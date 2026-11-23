from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page()
    page.goto("http://127.0.0.1:3000/pages/student/student-services.html")
    
    res = page.evaluate("""() => {
        for (const sheet of document.styleSheets) {
            if (sheet.href && sheet.href.includes('navbar.css')) {
                const rules = [];
                for (let i = 0; i < sheet.cssRules.length; i++) {
                    const r = sheet.cssRules[i];
                    rules.push(r.selectorText || r.cssText.substring(0, 40));
                }
                return rules;
            }
        }
        return [];
    }""")
    print("Found", len(res), "rules. Last 20 rules:")
    for r in res[-20:]:
        print(r)
    b.close()
