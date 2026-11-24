from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # Desktop 1440px
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(400)
    
    # Check text removal
    content = page.content()
    has_curriculum = 'Curriculum' in content
    has_hrs = 'hrs/wk' in content
    print(f"Contains 'Curriculum': {has_curriculum}")
    print(f"Contains 'hrs/wk': {has_hrs}")
    
    # Check hover animation on Card 1
    card = page.locator('.dept-card').first
    box_before = card.bounding_box()
    transform_before = page.evaluate("() => window.getComputedStyle(document.querySelector('.dept-card')).transform")
    
    card.hover()
    page.wait_for_timeout(200)
    box_hover = card.bounding_box()
    transform_hover = page.evaluate("() => window.getComputedStyle(document.querySelector('.dept-card')).transform")
    
    print(f"Card 1 before hover: y={box_before['y']}, transform={transform_before}")
    print(f"Card 1 on hover:     y={box_hover['y']}, transform={transform_hover}")
    y_diff = abs(box_hover['y'] - box_before['y'])
    print(f"Vertical movement: {y_diff}px (Expected 0px)")
    
    # Verify no moving box
    no_motion = y_diff == 0 and (transform_hover == 'none' or transform_hover == 'matrix(1, 0, 0, 1, 0, 0)')
    print(f"NO MOVING BOX ANIMATION STATUS: {'PASSED' if no_motion else 'FAILED'}")
    
    # Screenshot desktop
    page.screenshot(path='tools/departments_clean_desktop_1440.png')
    
    # Tablet 768px
    page.set_viewport_size({'width': 768, 'height': 1024})
    page.wait_for_timeout(300)
    page.screenshot(path='tools/departments_clean_tablet_768.png')
    
    # Mobile 375px
    page.set_viewport_size({'width': 375, 'height': 667})
    page.wait_for_timeout(300)
    page.screenshot(path='tools/departments_clean_mobile_375.png')
    
    browser.close()
    print("ALL VERIFICATIONS COMPLETED!")
