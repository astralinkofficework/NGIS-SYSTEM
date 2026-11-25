from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto('http://127.0.0.1:3000/pages/student/student-lost-found.html')
    page.click('#openReportHeroBtn')
    
    rules = page.evaluate('''() => {
        const el = document.getElementById('reportModal');
        const matched = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && el.matches(rule.selectorText)) {
                        const bg = rule.style.backgroundColor || rule.style.background;
                        if (bg) {
                            matched.push({
                                href: sheet.href,
                                selector: rule.selectorText,
                                bg: bg
                            });
                        }
                    }
                }
            } catch(e) {}
        }
        return matched;
    }''')
    for r in rules:
        print(f"{r['href']} :: {r['selector']} --> {r['bg']}")
    actual = page.evaluate("() => window.getComputedStyle(document.getElementById('reportModal')).backgroundColor")
    print('ACTUAL COMPUTED BG:', actual)
    browser.close()
