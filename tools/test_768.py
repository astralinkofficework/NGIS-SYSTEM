from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 768, 'height': 1024})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate('openNewRequestModal()')
    page.wait_for_timeout(300)
    page.evaluate('srvIsDirty = true; closeNewRequestModal(false);')
    page.wait_for_timeout(500)
    d = page.evaluate("() => !!document.getElementById('ngisUniversalDialogBackdrop')")
    print('Dialog open on 768:', d)
    browser.close()
