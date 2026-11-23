from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(500)
    
    page.evaluate("""() => {
        const style = document.createElement('style');
        style.textContent = `
            .ngis-navbar.ngis-navbar-on-hero {
                background: #176B45 !important;
                background-color: #176B45 !important;
            }
            .main > .hero.hero-main,
            .main > .hero:has(.hero-body),
            .main > #heroBanner:has(.hero-body) {
                margin-top: 0 !important;
                padding-top: 16px !important;
            }
        `;
        document.head.appendChild(style);
    }""")
    
    shot_desk = "C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/seamless_desktop_1440.png"
    page.screenshot(path=shot_desk)
    
    # Also test 1024px
    page.set_viewport_size({"width": 1024, "height": 768})
    page.wait_for_timeout(300)
    shot_1024 = "C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/seamless_tablet_1024.png"
    page.screenshot(path=shot_1024)
    
    # Also test 375px
    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_timeout(300)
    shot_375 = "C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/seamless_mobile_375.png"
    page.screenshot(path=shot_375)
    
    print("Screenshots saved successfully!")
    b.close()
