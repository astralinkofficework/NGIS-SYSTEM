from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(1000)
    page.screenshot(path='tools/curr_attendance.png')
    
    page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(1000)
    page.screenshot(path='tools/curr_announcements.png')
    
    browser.close()
