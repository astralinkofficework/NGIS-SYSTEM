from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')

    rule_info = page.evaluate("""() => {
        const el = document.getElementById('pf2First');
        const matched = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && el.matches(rule.selectorText) && rule.style.backgroundColor) {
                        matched.push({
                            href: sheet.href,
                            selector: rule.selectorText,
                            bg: rule.style.backgroundColor,
                            priority: rule.style.getPropertyPriority('background-color') || rule.style.getPropertyPriority('background')
                        });
                    }
                }
            } catch (e) {}
        }
        return matched;
    }""")
    for r in rule_info:
        print(r)
    browser.close()
