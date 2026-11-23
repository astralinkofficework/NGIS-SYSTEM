from playwright.sync_api import sync_playwright
import json

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 375, "height": 667})
    page.goto("http://127.0.0.1:3000/pages/student/student-timetable.html", wait_until="networkidle")
    rules = page.evaluate('''() => {
        const el = document.querySelector('.main');
        const matched = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && el.matches(rule.selectorText)) {
                        if (rule.style.paddingLeft || rule.style.padding) {
                            matched.push({
                                href: sheet.href ? sheet.href.split('/').pop() : 'inline',
                                selector: rule.selectorText,
                                padding: rule.style.padding,
                                paddingLeft: rule.style.paddingLeft,
                                paddingRight: rule.style.paddingRight
                            });
                        }
                    }
                }
            } catch (e) {}
        }
        return matched;
    }''')
    print(json.dumps(rules, indent=2))
    browser.close()
