from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    test_pages = [
        ('http://127.0.0.1:3000/pages/admin/courses.html', 'Admin Courses'),
        ('http://127.0.0.1:3000/pages/teacher/classes.html', 'Teacher Classes'),
        ('http://127.0.0.1:3000/pages/student/student-service-hub.html', 'Student Service Hub'),
        ('http://127.0.0.1:3000/pages/student/student-reports.html', 'Student Reports'),
    ]
    for url, name in test_pages:
        try:
            page.goto(url, wait_until='networkidle')
            page.wait_for_timeout(500)
            primary_btns = page.locator('.btn-primary, .ngis-btn-primary').all()
            sec_btns = page.locator('.btn-secondary, .ngis-btn-secondary, .sh-filter-btn').all()
            print(f'\n=== {name} ===')
            for b in primary_btns[:3]:
                txt = b.inner_text().strip().replace('\n', ' ')[:30]
                bg = b.evaluate('el => window.getComputedStyle(el).backgroundColor')
                col = b.evaluate('el => window.getComputedStyle(el).color')
                print(f'  PRIMARY: "{txt}" => bg={bg} | color={col}')
            for b in sec_btns[:3]:
                txt = b.inner_text().strip().replace('\n', ' ')[:30]
                bg = b.evaluate('el => window.getComputedStyle(el).backgroundColor')
                col = b.evaluate('el => window.getComputedStyle(el).color')
                print(f'  SECONDARY: "{txt}" => bg={bg} | color={col}')
        except Exception as e:
            print(f'Error checking {url}: {e}')
    browser.close()
