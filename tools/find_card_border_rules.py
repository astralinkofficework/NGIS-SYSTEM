from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student')
    page.wait_for_timeout(500)
    card = page.query_selector('.dept-card')
    card.hover()
    rules = page.evaluate('''el => {
        const matched = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && el.matches(rule.selectorText)) {
                        if (rule.style.border || rule.style.borderWidth || rule.style.boxShadow) {
                            matched.push({
                                href: sheet.href,
                                selector: rule.selectorText,
                                border: rule.style.border || rule.style.borderWidth,
                                shadow: rule.style.boxShadow
                            });
                        }
                    }
                }
            } catch(e) {}
        }
        return matched;
    }''', card)
    for r in rules:
        print(f"{r['href']} :: {r['selector']}")
        print(f"   border: {r['border']} | shadow: {r['shadow']}")
    browser.close()
