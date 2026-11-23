from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:3000/pages/admin/admin.html", wait_until="networkidle")
    
    data = page.evaluate("""() => {
        const title = document.querySelector('.ngis-nav-brand-title');
        const sub = document.querySelector('.ngis-nav-brand-sub');
        const btn = document.querySelector('.ngis-nav-btn');
        const chipName = document.querySelector('.ngis-profile-name');
        const searchWrap = document.querySelector('.ngis-nav-search-wrap');
        const nav = document.getElementById('ngisGlobalNavbar');
        const cs = window.getComputedStyle(nav);
        
        return {
            navClasses: nav ? nav.className : null,
            navBg: cs.backgroundColor,
            titleColor: title ? window.getComputedStyle(title).color : null,
            btnColor: btn ? window.getComputedStyle(btn).color : null,
            chipNameColor: chipName ? window.getComputedStyle(chipName).color : null,
            searchWrapBg: searchWrap ? window.getComputedStyle(searchWrap).backgroundColor : null
        };
    }""")
    print("Admin Portal check:", data)
    b.close()
