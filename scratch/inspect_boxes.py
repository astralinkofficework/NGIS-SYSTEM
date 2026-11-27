from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-notebook.html')
    page.wait_for_timeout(1000)
    page.click('#nbNewBtn')
    page.wait_for_timeout(300)
    page.click('[data-create="document"]')
    page.wait_for_timeout(1000)
    
    topbar_box = page.locator('.nb-doc-topbar').bounding_box()
    toolbar_box = page.locator('#nbFormatToolbar').bounding_box()
    surface_box = page.locator('#nbDocSurface').bounding_box()
    ruler_box = page.locator('#nbCanvasRuler').bounding_box()
    
    print('Topbar Box:', topbar_box)
    print('Toolbar Box:', toolbar_box)
    print('Surface Box:', surface_box)
    print('Ruler Box:', ruler_box)
    
    browser.close()
