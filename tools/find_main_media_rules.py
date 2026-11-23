from playwright.sync_api import sync_playwright
import json

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 375, "height": 667})
    page.goto("http://127.0.0.1:3000/pages/student/student-timetable.html", wait_until="networkidle")
    rules = page.evaluate('''() => {
        const el = document.querySelector('.main');
        const matched = [];
        function checkRule(r, sheetHref) {
            if (r.type === CSSRule.MEDIA_RULE) {
                if (window.matchMedia(r.media.mediaText).matches) {
                    for (const sub of r.cssRules) checkRule(sub, sheetHref);
                }
            } else if (r.selectorText && el.matches(r.selectorText)) {
                if (r.style.paddingLeft || r.style.padding) {
                    matched.push({
                        href: sheetHref,
                        selector: r.selectorText,
                        cssText: r.cssText
                    });
                }
            }
        }
        for (const sheet of document.styleSheets) {
            try {
                const sheetHref = sheet.href ? sheet.href.split('/').pop() : 'inline';
                for (const rule of sheet.cssRules) {
                    checkRule(rule, sheetHref);
                }
            } catch (e) {}
        }
        return matched;
    }''')
    print(json.dumps(rules, indent=2))
    browser.close()
