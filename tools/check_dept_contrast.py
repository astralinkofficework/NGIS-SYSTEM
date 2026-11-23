from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=khmer&portal=student')
    
    data = page.evaluate("""() => {
        const title = document.querySelector('.ngis-nav-brand-title');
        const nav = document.getElementById('ngisGlobalNavbar');
        const matched = [];
        for (const s of document.styleSheets) {
            try {
                for (const r of s.cssRules || []) {
                    if (r.selectorText && title.matches(r.selectorText)) {
                        matched.push({ sel: r.selectorText, color: r.style.color, href: s.href });
                    }
                }
            } catch(e){}
        }
        return {
            navClasses: nav ? nav.className : null,
            computedColor: title ? window.getComputedStyle(title).color : null,
            matchedRules: matched
        };
    }""")
    print("Computed color:", data['computedColor'])
    print("Nav classes:", data['navClasses'])
    print("Matched rules:")
    for r in data['matchedRules']:
        print(r)
    b.close()
