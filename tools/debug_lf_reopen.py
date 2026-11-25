from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-lost-found.html')
    page.wait_for_timeout(600)
    
    print('Initial classes:', page.evaluate("() => document.getElementById('reportModal').className"))
    page.click('#openReportHeroBtn')
    page.wait_for_timeout(100)
    print('After open click:', page.evaluate("() => document.getElementById('reportModal').className"))
    print('After open computed bg:', page.evaluate("() => window.getComputedStyle(document.getElementById('reportModal')).backgroundColor"))
    page.click("#reportModal button[aria-label='Close']")
    print('Immediately after close click:', page.evaluate("() => document.getElementById('reportModal').className"))
    page.wait_for_timeout(300)
    print('After 300ms:', page.evaluate("() => document.getElementById('reportModal').className"))
    
    page.click('#openReportHeroBtn')
    page.wait_for_timeout(100)
    print('After re-open click:', page.evaluate("() => document.getElementById('reportModal').className"))
    browser.close()
