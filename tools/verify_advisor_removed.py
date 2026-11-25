from playwright.sync_api import sync_playwright

errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    
    page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=khmer&portal=student')
    page.wait_for_timeout(1000)
    
    advisor_name = page.query_selector('#advisorName')
    advisor_section = page.query_selector("section[aria-label='Department Advisory']")
    has_text = 'Lokru Sokha Mean' in page.content()
    
    print('advisorName in DOM:', advisor_name is not None)
    print('advisorSection in DOM:', advisor_section is not None)
    print('Has Lokru Sokha Mean text on page:', has_text)
    print('Console Errors:', errors)
    
    page.screenshot(path='C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/department_khmer_after.png', full_page=True)
    browser.close()
print('Full page screenshot saved!')
