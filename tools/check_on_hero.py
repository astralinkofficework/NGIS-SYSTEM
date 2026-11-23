from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    r = page.evaluate("""() => {
        for (const s of document.styleSheets) {
            if (s.href && s.href.includes('navbar.css')) {
                return Array.from(s.cssRules)
                    .map(x => x.selectorText || x.cssText.substring(0, 50))
                    .filter(x => x && x.includes('on-hero'));
            }
        }
        return [];
    }""")
    print("Matches for on-hero:", len(r))
    for item in r:
        print(item)
    b.close()
