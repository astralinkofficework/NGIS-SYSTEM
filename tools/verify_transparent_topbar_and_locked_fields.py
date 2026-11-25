from playwright.sync_api import sync_playwright

def verify():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ── Test 1: Desktop 1440px on student-profile.html ──
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        url = 'http://127.0.0.1:3000/pages/student/student-profile.html'
        print(f"Loading {url} at 1440px...")
        page.goto(url, wait_until='networkidle')

        # 1. Navbar transparent check
        navbar = page.locator('#ngisGlobalNavbar')
        assert navbar.count() > 0, "Navbar not found!"
        nav_bg = navbar.evaluate("el => window.getComputedStyle(el).backgroundColor")
        print(f"Navbar background-color: {nav_bg}")
        assert nav_bg in ['rgba(0, 0, 0, 0)', 'transparent'], f"Navbar background is not transparent! Got: {nav_bg}"

        # 2. Navbar text color check
        brand_title = page.locator('.ngis-nav-brand-title').first
        brand_color = brand_title.evaluate("el => window.getComputedStyle(el).color")
        print(f"Brand title color: {brand_color}")
        assert brand_color != 'rgb(255, 255, 255)', f"Brand title should be dark neutral, got white: {brand_color}"

        # 3. Hero banner check
        hero_banner = page.locator('#heroBanner')
        if hero_banner.count() > 0:
            is_visible = hero_banner.is_visible()
            disp = hero_banner.evaluate("el => window.getComputedStyle(el).display")
            print(f"Hero banner visibility: {is_visible}, display: {disp}")
            assert not is_visible or disp == 'none', "Hero banner should be hidden when showHeroBody: false!"
        else:
            print("Hero banner was removed from DOM as expected.")

        # 4. Profile content positioning
        content = page.locator('#profileContent')
        content_margin_top = content.evaluate("el => parseFloat(window.getComputedStyle(el).marginTop)")
        print(f"Profile content margin-top: {content_margin_top}px")
        assert content_margin_top >= 0, f"Profile content should not have negative margin overlap! Got: {content_margin_top}"

        # 5. Locked fields check
        first_input = page.locator('#pf2First')
        last_input = page.locator('#pf2Last')
        email_input = page.locator('#pf2AltEmail')

        # Readonly attribute
        assert first_input.get_attribute('readonly') is not None, "First Name is not readonly!"
        assert last_input.get_attribute('readonly') is not None, "Last Name is not readonly!"
        assert email_input.get_attribute('readonly') is not None, "Email is not readonly!"

        # Background color check
        first_bg = first_input.evaluate("el => window.getComputedStyle(el).backgroundColor")
        print(f"First Name background: {first_bg}")
        assert first_bg == 'rgb(241, 245, 249)', f"Expected #F1F5F9 (rgb(241, 245, 249)), got {first_bg}"

        # Cursor check
        first_cursor = first_input.evaluate("el => window.getComputedStyle(el).cursor")
        print(f"First Name cursor: {first_cursor}")
        assert first_cursor == 'not-allowed', f"Expected cursor not-allowed, got {first_cursor}"

        # Attempt to type (with short timeout)
        initial_first = first_input.input_value()
        try:
            first_input.fill('ChangedName', timeout=1000)
        except Exception as e:
            print("Fill blocked successfully as expected.")
        final_first = first_input.input_value()
        assert final_first == initial_first, f"First name value changed! Expected {initial_first}, got {final_first}"

        # Check locked badge tags
        locked_tags = page.locator('.pf2-input-wrap .pf2-inline-tag')
        tag_count = locked_tags.count()
        print(f"Found {tag_count} locked/inline tags in input wraps")
        assert tag_count >= 3, f"Expected at least 3 locked badges, got {tag_count}"

        # Capture desktop screenshot
        desktop_shot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\profile_clean_transparent_desktop.png'
        page.screenshot(path=desktop_shot, full_page=False)
        print(f"Saved desktop screenshot: {desktop_shot}")

        # ── Test 2: Tablet 768px ──
        page.set_viewport_size({'width': 768, 'height': 1024})
        page.wait_for_timeout(500)
        tablet_shot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\profile_clean_transparent_tablet.png'
        page.screenshot(path=tablet_shot, full_page=False)
        print(f"Saved tablet screenshot: {tablet_shot}")

        # ── Test 3: Mobile 375px ──
        page.set_viewport_size({'width': 375, 'height': 812})
        page.wait_for_timeout(500)
        mobile_shot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\profile_clean_transparent_mobile.png'
        page.screenshot(path=mobile_shot, full_page=False)
        print(f"Saved mobile screenshot: {mobile_shot}")

        # ── Test 4: Verify student.html (dashboard) has transparent navbar with dark text ──
        page.set_viewport_size({'width': 1440, 'height': 900})
        dash_url = 'http://127.0.0.1:3000/pages/student/student.html'
        print(f"Checking student dashboard {dash_url}...")
        page.goto(dash_url, wait_until='networkidle')
        dash_brand = page.locator('.ngis-nav-brand-title').first
        dash_brand_color = dash_brand.evaluate("el => window.getComputedStyle(el).color")
        print(f"Dashboard brand title color: {dash_brand_color}")
        assert dash_brand_color != 'rgb(255, 255, 255)', f"Dashboard with light surface should have dark brand title! Got: {dash_brand_color}"

        # ── Test 5: Verify student-notifications.html has transparent navbar with dark text ──
        notif_url = 'http://127.0.0.1:3000/pages/student/student-notifications.html'
        print(f"Checking notifications {notif_url}...")
        page.goto(notif_url, wait_until='networkidle')
        notif_brand = page.locator('.ngis-nav-brand-title').first
        notif_brand_color = notif_brand.evaluate("el => window.getComputedStyle(el).color")
        print(f"Notifications brand title color (no hero body): {notif_brand_color}")
        assert notif_brand_color != 'rgb(255, 255, 255)', f"Notifications brand should be dark neutral! Got: {notif_brand_color}"
        notif_shot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\notifications_clean_transparent.png'
        page.screenshot(path=notif_shot, full_page=False)

        print("\nALL 5 TESTS PASSED WITH 100% SUCCESS!")
        browser.close()

if __name__ == '__main__':
    verify()
