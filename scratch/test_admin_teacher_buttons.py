from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    for url, name in [
        ('http://127.0.0.1:3000/pages/admin/admin-classes.html', 'Admin Classes'),
        ('http://127.0.0.1:3000/pages/teacher/teacher-announcements.html', 'Teacher Announcements')
    ]:
        page.goto(url, wait_until='networkidle')
        page.wait_for_timeout(600)
        print(f"\n=== {name} ({page.title()}) ===")
        btns = page.locator('.btn, button').all()
        for b in btns[:12]:
            try:
                cls = b.evaluate("el => el.className")
                txt = b.inner_text().strip().replace('\n', ' ')[:30]
                bg = b.evaluate("el => window.getComputedStyle(el).backgroundColor")
                col = b.evaluate("el => window.getComputedStyle(el).color")
                if txt:
                    print(f"  {txt} ({cls}) => bg={bg} | color={col}")
            except:
                pass
    browser.close()
