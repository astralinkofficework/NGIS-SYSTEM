from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    
    rules = page.evaluate("""() => {
        let lastSheet = null;
        for (const s of document.styleSheets) {
            if (s.href && s.href.includes('ui-cleanup.css')) {
                lastSheet = s;
            }
        }
        if (!lastSheet) return 'ui-cleanup.css not found';
        try {
            const count = lastSheet.cssRules.length;
            const lastRules = [];
            for (let i = Math.max(0, count - 10); i < count; i++) {
                lastRules.push(lastSheet.cssRules[i].cssText);
            }
            return { count, lastRules };
        } catch(e) {
            return 'CORS or parse error: ' + e.message;
        }
    }""")
    print('Rules in ui-cleanup.css:', rules)
    browser.close()
