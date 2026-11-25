import sys
from playwright.sync_api import sync_playwright

def run_tests():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        print("=== Test 1: Desktop Initial State (Expanded) ===")
        # Start fresh with expanded preference
        page.goto('http://localhost:3000/pages/student/student-services.html')
        page.wait_for_load_state('networkidle')
        page.evaluate("() => { localStorage.setItem('ngis-sidebar-collapsed', '0'); localStorage.setItem('ngis-student-sidebar-collapsed', '0'); }")
        page.reload()
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)

        # Measure sidebar and main
        sidebar_box = page.locator('#sidebar').bounding_box()
        main_box = page.locator('.main').bounding_box()
        navbar_box = page.locator('.ngis-navbar').bounding_box()

        print(f"Sidebar bbox: {sidebar_box}")
        print(f"Main bbox: {main_box}")
        print(f"Navbar bbox: {navbar_box}")

        assert sidebar_box['width'] > 200, f"Expected sidebar expanded > 200px, got {sidebar_box['width']}"
        assert main_box['x'] > 200, f"Expected main margin-left > 200px, got {main_box['x']}"

        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/sidebar_desktop_expanded.png")

        print("=== Test 2: Toggle Collapse on Desktop ===")
        # Click topbar collapse button
        topbar_toggle = page.locator('#navSidebarCollapseBtn')
        assert topbar_toggle.is_visible(), "Topbar toggle button should be visible on desktop"
        topbar_toggle.click()
        page.wait_for_timeout(400) # Wait for 200ms transition

        # Check collapsed state
        sidebar_box_c = page.locator('#sidebar').bounding_box()
        main_box_c = page.locator('.main').bounding_box()
        navbar_box_c = page.locator('.ngis-navbar').bounding_box()

        print(f"Collapsed Sidebar bbox: {sidebar_box_c}")
        print(f"Collapsed Main bbox: {main_box_c}")
        print(f"Collapsed Navbar bbox: {navbar_box_c}")

        # Verify completely hidden (0px width or off-screen translateX)
        is_hidden = page.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            const style = window.getComputedStyle(sb);
            const rect = sb.getBoundingClientRect();
            return {
                offsetWidth: sb.offsetWidth,
                rectWidth: rect.width,
                visibility: style.visibility,
                opacity: style.opacity,
                transform: style.transform,
                bodyHasClass: document.body.classList.contains('sidebar-collapsed'),
                mainMarginLeft: window.getComputedStyle(document.querySelector('.main')).marginLeft,
                navbarMarginLeft: window.getComputedStyle(document.querySelector('.ngis-navbar')).marginLeft,
                scrollWidth: document.documentElement.scrollWidth,
                clientWidth: document.documentElement.clientWidth
            };
        }""")
        print("Collapsed metrics:", is_hidden)

        assert is_hidden['offsetWidth'] == 0 or is_hidden['visibility'] == 'hidden', "Sidebar should be completely hidden"
        assert is_hidden['mainMarginLeft'] == '0px', f"Main margin-left should be 0px, got {is_hidden['mainMarginLeft']}"
        assert is_hidden['navbarMarginLeft'] == '0px', f"Navbar margin-left should be 0px, got {is_hidden['navbarMarginLeft']}"
        assert is_hidden['scrollWidth'] <= is_hidden['clientWidth'] + 2, "No horizontal overflow permitted"

        # Check topbar toggle is still visible and has correct aria
        assert topbar_toggle.is_visible(), "Topbar toggle must remain visible when sidebar is collapsed"
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/sidebar_desktop_collapsed.png")

        print("=== Test 3: Preference Persistence across Refresh ===")
        page.reload()
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)

        persisted = page.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            return {
                hasCollapsedClass: sb.classList.contains('collapsed'),
                bodyCollapsed: document.body.classList.contains('sidebar-collapsed'),
                offsetWidth: sb.offsetWidth,
                visibility: window.getComputedStyle(sb).visibility
            };
        }""")
        print("Persisted state after reload:", persisted)
        assert persisted['hasCollapsedClass'], "Sidebar must retain collapsed class on refresh"
        assert persisted['bodyCollapsed'], "Body must retain sidebar-collapsed class on refresh"
        assert persisted['offsetWidth'] == 0 or persisted['visibility'] == 'hidden', "Sidebar must stay completely hidden"

        print("=== Test 4: Reopen Sidebar via Topbar Toggle ===")
        page.locator('#navSidebarCollapseBtn').click()
        page.wait_for_timeout(400)

        reopened = page.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            return {
                hasCollapsedClass: sb.classList.contains('collapsed'),
                bodyCollapsed: document.body.classList.contains('sidebar-collapsed'),
                offsetWidth: sb.offsetWidth,
                visibility: window.getComputedStyle(sb).visibility,
                mainMarginLeft: window.getComputedStyle(document.querySelector('.main')).marginLeft
            };
        }""")
        print("Reopened state:", reopened)
        assert not reopened['hasCollapsedClass'], "Sidebar must not be collapsed"
        assert reopened['offsetWidth'] > 200, "Sidebar width must be > 200px"
        assert reopened['mainMarginLeft'] != '0px', "Main margin-left must be restored"

        print("=== Test 5: Verify across another Portal (Admin) ===")
        # Collapse on student, navigate to admin, check it stays collapsed
        page.locator('#navSidebarCollapseBtn').click()
        page.wait_for_timeout(300)
        page.goto('http://localhost:3000/pages/admin/admin-attendance.html')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)

        admin_state = page.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            return {
                hasCollapsedClass: sb ? sb.classList.contains('collapsed') : null,
                bodyCollapsed: document.body.classList.contains('sidebar-collapsed'),
                mainMarginLeft: document.querySelector('.main') ? window.getComputedStyle(document.querySelector('.main')).marginLeft : null
            };
        }""")
        print("Admin portal state with saved preference:", admin_state)
        assert admin_state['hasCollapsedClass'], "Admin sidebar should inherit collapsed state"
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/sidebar_admin_collapsed.png")

        # Open sidebar on Admin
        page.locator('#navSidebarCollapseBtn').click()
        page.wait_for_timeout(400)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/sidebar_admin_expanded.png")

        print("=== Test 6: Tablet Viewport (768px) ===")
        page.set_viewport_size({'width': 768, 'height': 1024})
        page.goto('http://localhost:3000/pages/student/student-services.html')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)

        tablet_toggle = page.locator('#navSidebarCollapseBtn')
        assert tablet_toggle.is_visible(), "Hamburger/toggle must be visible on tablet"

        # Open mobile drawer
        tablet_toggle.click()
        page.wait_for_timeout(400)
        drawer_open = page.evaluate("() => document.getElementById('sidebar').classList.contains('open')")
        print("Tablet drawer open:", drawer_open)
        assert drawer_open, "Sidebar drawer should open on tablet"
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/sidebar_tablet_drawer_open.png")

        # Close via close button or scrim
        page.locator('#sidebarCloseBtn').click()
        page.wait_for_timeout(400)
        drawer_closed = page.evaluate("() => !document.getElementById('sidebar').classList.contains('open')")
        assert drawer_closed, "Sidebar drawer should close"

        print("=== Test 7: Mobile Viewport (375px) ===")
        page.set_viewport_size({'width': 375, 'height': 812})
        page.goto('http://localhost:3000/pages/student/student-services.html')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)

        mob_hamburger = page.locator('#ngisMobileMenuBtn')
        assert mob_hamburger.is_visible(), "Hamburger must be visible on mobile"
        mob_hamburger.click()
        page.wait_for_timeout(400)
        mob_drawer_open = page.evaluate("() => document.getElementById('sidebar').classList.contains('open')")
        assert mob_drawer_open, "Mobile drawer should open on mobile"
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/sidebar_mobile_drawer_open.png")

        # Close mobile drawer
        page.locator('#sidebarCloseBtn').click()
        page.wait_for_timeout(400)
        mob_drawer_closed = page.evaluate("() => !document.getElementById('sidebar').classList.contains('open')")
        assert mob_drawer_closed, "Mobile drawer should close on mobile"
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/sidebar_mobile_drawer_closed.png")

        browser.close()
        print("ALL TESTS PASSED SUCCESSFULLY!")

if __name__ == '__main__':
    run_tests()
