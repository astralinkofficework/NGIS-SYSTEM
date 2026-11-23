from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const hero = document.getElementById('heroBanner');
        const nav = document.getElementById('ngisGlobalNavbar');
        const main = document.querySelector('main.main');
        
        // Let's test what happens if we change hero or nav styles live
        return {
            heroParent: hero.parentElement.tagName + '.' + hero.parentElement.className,
            heroPrevSibling: hero.previousElementSibling ? hero.previousElementSibling.tagName : null,
            heroZIndex: window.getComputedStyle(hero).zIndex,
            heroPosition: window.getComputedStyle(hero).position,
            heroBg: window.getComputedStyle(hero).backgroundColor,
            heroBgImg: window.getComputedStyle(hero).backgroundImage,
            heroTop: hero.getBoundingClientRect().top,
            heroBottom: hero.getBoundingClientRect().bottom,
            heroHeight: hero.getBoundingClientRect().height,
            navTop: nav.getBoundingClientRect().top,
            navBottom: nav.getBoundingClientRect().bottom,
            mainTop: main.getBoundingClientRect().top
        };
    }""")
    print("Inspection:", res)
    b.close()
