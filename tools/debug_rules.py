from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    page.wait_for_timeout(1000)
    
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(300)
    page.click("button[data-key='transcript']")
    page.wait_for_timeout(200)
    page.click('#srvCancelBtn')
    page.wait_for_timeout(400)
    
    rule_info = page.evaluate("""() => {
        const el = document.getElementById('ngisUniversalDialogBackdrop');
        if (!el) return 'No element';
        const matchingRules = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const rule of sheet.cssRules) {
                    if (rule.selectorText && el.matches(rule.selectorText)) {
                        if (rule.style.display || rule.style.visibility || rule.style.opacity) {
                            matchingRules.push({
                                selector: rule.selectorText,
                                display: rule.style.display,
                                visibility: rule.style.visibility,
                                opacity: rule.style.opacity,
                                href: (sheet.href || 'inline').split('/').pop()
                            });
                        }
                    }
                }
            } catch (e) {}
        }
        return matchingRules;
    }""")
    print('Matching rules:', rule_info)
    browser.close()
