from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:3000/pages/student/student-services.html", wait_until="networkidle")
    
    data = page.evaluate("""() => {
        const title = document.querySelector('.ngis-nav-brand-title');
        const sub = document.querySelector('.ngis-nav-brand-sub');
        const btn = document.querySelector('.ngis-nav-btn');
        const chipName = document.querySelector('.ngis-profile-name');
        const searchWrap = document.querySelector('.ngis-nav-search-wrap');
        const searchInput = document.querySelector('.ngis-nav-search-input');
        const nav = document.getElementById('ngisGlobalNavbar');
        
        return {
            navClasses: nav ? nav.className : null,
            titleColor: title ? window.getComputedStyle(title).color : null,
            subColor: sub ? window.getComputedStyle(sub).color : null,
            btnColor: btn ? window.getComputedStyle(btn).color : null,
            chipNameColor: chipName ? window.getComputedStyle(chipName).color : null,
            searchWrapBg: searchWrap ? window.getComputedStyle(searchWrap).backgroundColor : null,
            searchInputColor: searchInput ? window.getComputedStyle(searchInput).color : null
        };
    }""")
    print(data)
    b.close()
