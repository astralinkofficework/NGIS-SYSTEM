from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student', wait_until='networkidle')
    page.wait_for_timeout(400)
    
    # Capture topbar strip
    page.screenshot(path='tools/topbar_transparent_desktop.png', clip={'x': 0, 'y': 0, 'width': 1440, 'height': 80})
    
    # Capture with focus state on search
    search_input = page.locator('.ngis-nav-search-input:visible').first
    if search_input.count() > 0:
        search_input.focus()
        page.wait_for_timeout(200)
        page.screenshot(path='tools/topbar_transparent_focused.png', clip={'x': 0, 'y': 0, 'width': 1440, 'height': 80})
    
    # Tablet 768px
    page.set_viewport_size({'width': 768, 'height': 1024})
    page.wait_for_timeout(300)
    page.screenshot(path='tools/topbar_transparent_tablet.png', clip={'x': 0, 'y': 0, 'width': 768, 'height': 80})
    
    browser.close()
    print("Screenshots captured successfully!")
