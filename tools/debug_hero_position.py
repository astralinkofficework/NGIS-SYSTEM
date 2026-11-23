from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:3000/pages/student/student-services.html", wait_until="networkidle")
    
    data = page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        const shell = document.querySelector('.shell');
        const hero = document.querySelector('.hero, #heroBanner');
        const main = document.querySelector('.main');
        
        return {
            navRect: nav ? nav.getBoundingClientRect() : null,
            shellRect: shell ? shell.getBoundingClientRect() : null,
            mainRect: main ? main.getBoundingClientRect() : null,
            heroRect: hero ? hero.getBoundingClientRect() : null,
            heroStyles: hero ? {
                marginTop: window.getComputedStyle(hero).marginTop,
                paddingTop: window.getComputedStyle(hero).paddingTop,
                backgroundColor: window.getComputedStyle(hero).backgroundColor
            } : null,
            shellStyles: shell ? {
                marginTop: window.getComputedStyle(shell).marginTop,
                paddingTop: window.getComputedStyle(shell).paddingTop,
                overflow: window.getComputedStyle(shell).overflow
            } : null
        };
    }""")
    print(data)
    b.close()
