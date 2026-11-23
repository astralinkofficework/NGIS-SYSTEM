from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:3000/pages/student/student-services.html", wait_until="networkidle")
    
    rules = page.evaluate("""() => {
        const el = document.querySelector('.ngis-nav-brand-title');
        const matched = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules || []) {
                    if (rule.selectorText && el.matches(rule.selectorText)) {
                        matched.push({
                            selector: rule.selectorText,
                            color: rule.style.color,
                            href: sheet.href
                        });
                    }
                }
            } catch(e) {}
        }
        return matched;
    }""")
    for r in rules:
        print(r)
    b.close()
