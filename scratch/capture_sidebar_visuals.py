from playwright.sync_api import sync_playwright

art_dir = "C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536"

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # 1. Desktop 1440x900
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:3000/pages/student/student.html")
    page.wait_for_timeout(1000)
    page.screenshot(path=f"{art_dir}/student_sidebar_desktop.png")
    
    # 2. Hover on Inactive link (Academic Calendar)
    inactive = page.locator(".sidebar .side-nav > .nav-group > .nav-link:not(.active)").first
    if inactive.count() > 0:
        inactive.hover()
        page.wait_for_timeout(200)
        page.screenshot(path=f"{art_dir}/student_sidebar_hover_inactive.png")
        
    # 3. Hover on Active link (Dashboard)
    active = page.locator(".sidebar .nav-link.active").first
    if active.count() > 0:
        active.hover()
        page.wait_for_timeout(200)
        page.screenshot(path=f"{art_dir}/student_sidebar_hover_active.png")
        
    # 4. Expand Subgroup in Admin
    page.goto("http://127.0.0.1:3000/pages/admin/admin.html")
    page.wait_for_timeout(1000)
    sg = page.locator(".sidebar .nav-subgroup.collapsible").first
    if sg.count() > 0:
        sg.locator(".nav-subgroup-label").click()
        page.wait_for_timeout(350)
        page.screenshot(path=f"{art_dir}/admin_sidebar_expanded_subgroup.png")
        
    # 5. Mobile Drawer 375x812
    page_m = browser.new_page(viewport={"width": 375, "height": 812})
    page_m.goto("http://127.0.0.1:3000/pages/student/student.html")
    page_m.wait_for_timeout(1000)
    
    # Click mobile menu button or trigger openSidebar
    menu_btn = page_m.locator("#ngisMobileMenuBtn, .mobile-hamburger-btn").first
    if menu_btn.count() > 0 and menu_btn.is_visible():
        menu_btn.click()
    else:
        page_m.evaluate("() => { if (window.openSidebar) window.openSidebar(); }")
    page_m.wait_for_timeout(400)
    page_m.screenshot(path=f"{art_dir}/student_sidebar_mobile_drawer.png")
        
    browser.close()
    print("All screenshots captured successfully!")
