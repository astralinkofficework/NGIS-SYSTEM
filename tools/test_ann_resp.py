from playwright.sync_api import sync_playwright

viewports = [
    ('mobile_320', 320, 640),
    ('mobile_375', 375, 667),
    ('tablet_768', 768, 1024),
    ('desktop_1024', 1024, 768),
    ('desktop_1440', 1440, 900)
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, w, h in viewports:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
        page.screenshot(path=f'test_{name}.png')
        
        overflow = page.evaluate('''() => {
            const doc = document.documentElement;
            const body = document.body;
            return {
                docScroll: doc.scrollWidth,
                docClient: doc.clientWidth,
                bodyScroll: body.scrollWidth,
                bodyClient: body.clientWidth,
                hasOverflow: doc.scrollWidth > doc.clientWidth || body.scrollWidth > body.clientWidth
            };
        }''')
        print(f"{name} ({w}x{h}): overflow={overflow['hasOverflow']}, docScroll={overflow['docScroll']}, client={overflow['docClient']}")
    browser.close()
