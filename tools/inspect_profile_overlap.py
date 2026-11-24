from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.wait_for_timeout(500)
    
    hero = page.locator('#heroBanner .hero, .hero.hero-main').first
    hero_box = hero.bounding_box()
    print('Hero box:', hero_box)
    
    pf2_page = page.locator('.pf2-page').first
    pf2_page_box = pf2_page.bounding_box()
    print('pf2_page box:', pf2_page_box)
    
    pf2_overlap = page.locator('.pf2-overlap').first
    pf2_overlap_box = pf2_overlap.bounding_box()
    print('pf2_overlap box:', pf2_overlap_box)
    
    margin_top = pf2_overlap.evaluate('el => window.getComputedStyle(el).marginTop')
    padding_top = pf2_page.evaluate('el => window.getComputedStyle(el).paddingTop')
    main_pt = page.locator('main.main').evaluate('el => window.getComputedStyle(el).paddingTop')
    
    print('Computed pf2_overlap marginTop:', margin_top)
    print('Computed pf2_page paddingTop:', padding_top)
    print('Computed main paddingTop:', main_pt)
    
    # Check if there is an overlap or gap
    hero_bottom = hero_box['y'] + hero_box['height']
    overlap_top = pf2_overlap_box['y']
    gap_or_overlap = hero_bottom - overlap_top
    print(f'Hero bottom: {hero_bottom}, Overlap top: {overlap_top}')
    if gap_or_overlap > 0:
        print(f'Actual OVERLAP: {gap_or_overlap}px onto hero')
    else:
        print(f'Actual GAP: {-gap_or_overlap}px below hero')
        
    page.screenshot(path='tools/profile_current_desktop.png')
    browser.close()
