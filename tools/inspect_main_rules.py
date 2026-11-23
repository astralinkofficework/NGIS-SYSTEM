from playwright.sync_api import sync_playwright
import json

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 375, "height": 667})
    page.goto("http://127.0.0.1:3000/pages/student/student-timetable.html", wait_until="networkidle")
    info = page.evaluate('''() => {
        const main = document.querySelector('.main');
        const hero = document.querySelector('.hero');
        return {
            mainClass: main.className,
            mainInlineStyle: main.getAttribute('style'),
            heroClass: hero.className,
            heroInlineStyle: hero.getAttribute('style')
        };
    }''')
    print(json.dumps(info, indent=2))
    browser.close()
