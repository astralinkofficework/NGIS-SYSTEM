from playwright.sync_api import sync_playwright

viewports = [
    ('mobile_375', 375, 667),
    ('tablet_768', 768, 1024),
    ('desktop_1440', 1440, 900)
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, w, h in viewports:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/student/student-calendar.html', wait_until='networkidle')
        
        overflow = page.evaluate('''() => {
            const doc = document.documentElement;
            const body = document.body;
            return {
                docScroll: doc.scrollWidth,
                docClient: doc.clientWidth,
                hasOverflow: doc.scrollWidth > doc.clientWidth || body.scrollWidth > body.clientWidth
            };
        }''')
        print(f"{name} ({w}x{h}): overflow={overflow['hasOverflow']}")
        page.screenshot(path=f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/student_calendar_clean_{name}.png")
    browser.close()
print("Screenshots saved successfully!")
