from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.wait_for_timeout(400)
    
    hero_b = page.locator('header.hero, .hero').first.bounding_box()
    hero_bottom = hero_b['y'] + hero_b['height']
    
    status_b = page.locator('.pf2-status').bounding_box()
    grid_b = page.locator('.pf2-grid').bounding_box()
    left_b = page.locator('.pf2-left').bounding_box()
    tabs_b = page.locator('.pf2-tabs').bounding_box()
    card_b = page.locator('.pf2-form-card').first.bounding_box()
    
    print(f"Hero: top={hero_b['y']}, bottom={hero_bottom}, height={hero_b['height']}")
    print(f"Status pill: y={status_b['y']}, height={status_b['height']}, bottom={status_b['y']+status_b['height']}")
    print(f"Grid (content): y={grid_b['y']}, bottom={grid_b['y']+grid_b['height']}")
    print(f"Grid distance from hero bottom: {grid_b['y'] - hero_bottom}px")
    print(f"Left card (identity): y={left_b['y']}")
    print(f"Tabs: y={tabs_b['y']}")
    print(f"Right card (info form): y={card_b['y']}")
    browser.close()
