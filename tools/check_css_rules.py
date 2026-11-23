from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page()
    page.goto("http://127.0.0.1:3000/pages/student/student-services.html")
    
    rules = page.evaluate("""() => {
        for (const sheet of document.styleSheets) {
            if (sheet.href && sheet.href.includes('navbar.css')) {
                const list = [];
                for (let i = 0; i < sheet.cssRules.length; i++) {
                    const r = sheet.cssRules[i];
                    if (r.selectorText && r.selectorText.includes('hero')) {
                        list.push(r.selectorText + ' => ' + r.style.cssText);
                    }
                }
                return { count: sheet.cssRules.length, heroRules: list };
            }
        }
        return null;
    }""")
    print("Total rules in navbar.css:", rules.get('count') if rules else None)
    if rules:
        for r in rules.get('heroRules', []):
            print(r)
    b.close()
