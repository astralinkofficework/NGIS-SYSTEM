from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    rules = page.evaluate("""() => {
        for (const s of document.styleSheets) {
            if (s.href && s.href.includes('navbar.css')) {
                return Array.from(s.cssRules).map(r => r.selectorText || r.cssText.substring(0, 60));
            }
        }
        return [];
    }""")
    print("Total parsed rules:", len(rules))
    # print rule 50 to 80
    for i in range(50, min(100, len(rules))):
        print(f"Rule {i}: {rules[i]}")
    b.close()
