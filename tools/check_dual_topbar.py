from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const globalNav = document.getElementById('ngisGlobalNavbar');
        const heroTopbar = document.querySelector('.hero-topbar');
        const hero = document.getElementById('heroBanner');
        return {
            hasGlobalNav: !!globalNav,
            globalNavRect: globalNav ? globalNav.getBoundingClientRect() : null,
            globalNavDisplay: globalNav ? window.getComputedStyle(globalNav).display : null,
            hasHeroTopbar: !!heroTopbar,
            heroTopbarRect: heroTopbar ? heroTopbar.getBoundingClientRect() : null,
            heroTopbarDisplay: heroTopbar ? window.getComputedStyle(heroTopbar).display : null,
            heroRect: hero ? hero.getBoundingClientRect() : null
        };
    }""")
    print("Dual topbars check:", res)
    b.close()
