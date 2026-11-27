from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    for url, role in [("http://127.0.0.1:3000/pages/student/student.html", "student"),
                      ("http://127.0.0.1:3000/pages/teacher/teacher.html", "teacher"),
                      ("http://127.0.0.1:3000/pages/admin/admin.html", "admin")]:
        page.goto(url)
        page.wait_for_timeout(1000)
        
        # Test active item
        active_item = page.query_selector(".sidebar .nav-link.active")
        if active_item:
            style_info = page.evaluate("""(el) => {
                const s = window.getComputedStyle(el);
                const label = el.querySelector('.nav-link-label');
                const ls = label ? window.getComputedStyle(label) : null;
                const icon = el.querySelector('.nav-link-icon, .nav-icon, [data-ngis-icon]');
                const is = icon ? window.getComputedStyle(icon) : null;
                return {
                    bg: s.backgroundColor,
                    color: s.color,
                    labelColor: ls ? ls.color : null,
                    labelOpacity: ls ? ls.opacity : null,
                    labelVis: ls ? ls.visibility : null,
                    iconColor: is ? is.color : null,
                    iconOpacity: is ? is.opacity : null,
                    text: el.innerText.trim()
                };
            }""", active_item)
            print(f"\n=== {role.upper()} ACTIVE ITEM ({style_info['text']}) ===")
            print(style_info)
            
        # Test inactive item
        inactive_item = page.query_selector(".sidebar .nav-link:not(.active)")
        if inactive_item:
            # Hover it
            inactive_item.hover()
            page.wait_for_timeout(200)
            h_info = page.evaluate("""(el) => {
                const s = window.getComputedStyle(el);
                const label = el.querySelector('.nav-link-label');
                const ls = label ? window.getComputedStyle(label) : null;
                const icon = el.querySelector('.nav-link-icon, .nav-icon, [data-ngis-icon]');
                const is = icon ? window.getComputedStyle(icon) : null;
                return {
                    bg: s.backgroundColor,
                    color: s.color,
                    labelColor: ls ? ls.color : null,
                    iconColor: is ? is.color : null,
                    text: el.innerText.trim()
                };
            }""", inactive_item)
            print(f"=== {role.upper()} INACTIVE HOVER ({h_info['text']}) ===")
            print(h_info)
            
    browser.close()
