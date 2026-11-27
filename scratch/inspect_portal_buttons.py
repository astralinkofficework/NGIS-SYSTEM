from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    for url, name in [
        ('http://127.0.0.1:3000/pages/admin/admin-dashboard.html', 'Admin Dashboard'),
        ('http://127.0.0.1:3000/pages/teacher/teacher-dashboard.html', 'Teacher Dashboard'),
        ('http://127.0.0.1:3000/pages/principal/principal-dashboard.html', 'Principal Dashboard'),
    ]:
        page.goto(url, wait_until='networkidle')
        page.wait_for_timeout(600)
        btns = page.locator('button, a.btn, a[class*="btn"]').all()
        print(f'\n=== {name} Buttons ({len(btns)}) ===')
        for b in btns[:10]:
            try:
                tag = b.evaluate('el => el.tagName.toLowerCase()')
                cls = b.evaluate('el => el.className')
                txt = b.inner_text().strip().replace('\n', ' ')[:30]
                bg = b.evaluate('el => window.getComputedStyle(el).backgroundColor')
                col = b.evaluate('el => window.getComputedStyle(el).color')
                br = b.evaluate('el => window.getComputedStyle(el).borderColor')
                print(f'  <{tag} class="{cls}"> "{txt}" => bg={bg} | color={col} | border={br}')
            except Exception as e:
                pass
    browser.close()
