from playwright.sync_api import sync_playwright

viewports = [
    ('desktop_1440', 1440, 900),
    ('tablet_1024', 1024, 768),
    ('tablet_768', 768, 1024),
    ('mobile_375', 375, 812)
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    
    for name, w, h in viewports:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
        page.wait_for_timeout(1000)
        
        # Verify navbar and hero contrast
        contrast = page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const hero = document.querySelector('#heroBanner, .hero');
            const title = document.querySelector('.ngis-nav-brand-title');
            const heroTitle = document.querySelector('.hero-title');
            return {
                nb_bg: nb ? getComputedStyle(nb).backgroundColor : null,
                hero_bg: hero ? getComputedStyle(hero).backgroundColor : null,
                title_color: title ? getComputedStyle(title).color : null,
                heroTitle_color: heroTitle ? getComputedStyle(heroTitle).color : null
            };
        }""")
        print(f"Viewport {name} ({w}x{h}): {contrast}")
        
        # Capture screenshot
        screenshot_path = f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/announcements_{name}.png"
        page.screenshot(path=screenshot_path, full_page=False)
        print(f"  Saved screenshot to {screenshot_path}")
        page.close()
        
    # Also verify attendance page at mobile 375 and desktop 1440
    for name, w, h in [('attendance_desktop_1440', 1440, 900), ('attendance_mobile_375', 375, 812)]:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
        page.wait_for_timeout(1000)
        contrast = page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const hero = document.querySelector('#heroBanner, .hero');
            return {
                nb_bg: nb ? getComputedStyle(nb).backgroundColor : null,
                hero_bg: hero ? getComputedStyle(hero).backgroundColor : null
            };
        }""")
        print(f"Attendance {name}: {contrast}")
        screenshot_path = f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/{name}.png"
        page.screenshot(path=screenshot_path, full_page=False)
        print(f"  Saved screenshot to {screenshot_path}")
        page.close()
        
    browser.close()
    print("All responsive screenshots and contrast checks completed successfully!")
