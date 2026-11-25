from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')

    first = page.locator('#pf2First')
    dob = page.locator('#pf2Dob')

    first_bg = first.evaluate("el => window.getComputedStyle(el).backgroundColor")
    first_color = first.evaluate("el => window.getComputedStyle(el).color")
    first_cursor = first.evaluate("el => window.getComputedStyle(el).cursor")
    dob_bg = dob.evaluate("el => window.getComputedStyle(el).backgroundColor")

    print('First Name bg:', first_bg)
    print('First Name color:', first_color)
    print('First Name cursor:', first_cursor)
    print('DOB bg:', dob_bg)

    browser.close()
