from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-lost-found.html', wait_until='networkidle')
    page.evaluate("openReportModal('lost')")
    page.wait_for_timeout(300)
    
    rules = page.evaluate("""() => {
        const el = document.getElementById('reportModal');
        const matched = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && el.matches(rule.selectorText)) {
                        if (rule.style.backdropFilter || rule.style.background || rule.style.backgroundColor) {
                            matched.push({
                                href: sheet.href ? sheet.href.split('/').pop() : 'inline',
                                selector: rule.selectorText,
                                bg: rule.style.background || rule.style.backgroundColor,
                                blur: rule.style.backdropFilter
                            });
                        }
                    }
                }
            } catch(e) {}
        }
        return matched;
    }""")
    for r in rules:
        print(r)
    browser.close()
