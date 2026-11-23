import os
import sys
import time
from playwright.sync_api import sync_playwright

PAGE_URL = "http://127.0.0.1:3000/pages/student/student-services.html"
ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

def test_navbar_hamburger_visibility():
    errors = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # 1. Desktop Test (1280x800)
        print("\n--- 1. Testing Desktop Viewport (1280x800) ---")
        context_desktop = browser.new_context(viewport={"width": 1280, "height": 800})
        page_desktop = context_desktop.new_page()
        page_desktop.goto(PAGE_URL, wait_until="networkidle")
        time.sleep(1)
        
        collapse_btn = page_desktop.locator("#navSidebarCollapseBtn")
        is_btn_visible = collapse_btn.is_visible()
        btn_display = page_desktop.evaluate("document.getElementById('navSidebarCollapseBtn') ? window.getComputedStyle(document.getElementById('navSidebarCollapseBtn')).display : 'none'")
        divider_display = page_desktop.evaluate("document.querySelector('.ngis-nav-brand-divider') ? window.getComputedStyle(document.querySelector('.ngis-nav-brand-divider')).display : 'none'")
        
        print(f"Desktop navSidebarCollapseBtn visible: {is_btn_visible}, computed display: '{btn_display}'")
        print(f"Desktop ngis-nav-brand-divider computed display: '{divider_display}'")
        
        if is_btn_visible or btn_display != "none":
            errors.append(f"Desktop: navSidebarCollapseBtn must be hidden (display: none), but got '{btn_display}', visible: {is_btn_visible}")
        else:
            print("Desktop: navSidebarCollapseBtn is successfully HIDDEN (display: none)!")
            
        if divider_display != "none":
            errors.append(f"Desktop: ngis-nav-brand-divider must be hidden (display: none), but got '{divider_display}'")
        else:
            print("Desktop: ngis-nav-brand-divider is successfully HIDDEN (display: none)!")
            
        # Verify brand title and crest are visible
        crest_visible = page_desktop.locator(".ngis-nav-brand-crest").first.is_visible()
        brand_visible = page_desktop.locator(".ngis-nav-brand-title").first.is_visible()
        print(f"Desktop crest visible: {crest_visible}, brand title visible: {brand_visible}")
        if not (crest_visible and brand_visible):
            errors.append("Desktop: Brand crest or title is not visible")
            
        desktop_nav_img = os.path.join(ARTIFACT_DIR, "desktop_topbar_no_hamburger.png")
        page_desktop.locator("#ngisGlobalNavbar").screenshot(path=desktop_nav_img)
        print(f"Saved desktop navbar screenshot: {desktop_nav_img}")
        
        context_desktop.close()
        
        # 2. Tablet Test (768x1024)
        print("\n--- 2. Testing Tablet Viewport (768x1024) ---")
        context_tablet = browser.new_context(viewport={"width": 768, "height": 1024})
        page_tablet = context_tablet.new_page()
        page_tablet.goto(PAGE_URL, wait_until="networkidle")
        time.sleep(1)
        
        t_btn = page_tablet.locator("#navSidebarCollapseBtn")
        t_visible = t_btn.is_visible()
        t_display = page_tablet.evaluate("document.getElementById('navSidebarCollapseBtn') ? window.getComputedStyle(document.getElementById('navSidebarCollapseBtn')).display : 'none'")
        print(f"Tablet navSidebarCollapseBtn visible: {t_visible}, computed display: '{t_display}'")
        
        if not t_visible or "flex" not in t_display:
            errors.append(f"Tablet: navSidebarCollapseBtn should be visible (display: inline-flex), but got '{t_display}', visible: {t_visible}")
        else:
            print("Tablet: navSidebarCollapseBtn is correctly VISIBLE for tablet drawer navigation.")
            
        # Click tablet button to verify it opens the drawer
        t_btn.click()
        time.sleep(0.4)
        drawer_open = page_tablet.evaluate("document.body.classList.contains('sidebar-drawer-open') || (document.getElementById('sidebarDrawer') && !document.getElementById('sidebarDrawer').classList.contains('hidden'))")
        print(f"Tablet drawer opened after clicking menu button: {drawer_open}")
        
        tablet_nav_img = os.path.join(ARTIFACT_DIR, "tablet_topbar_with_hamburger.png")
        page_tablet.screenshot(path=tablet_nav_img)
        print(f"Saved tablet screenshot: {tablet_nav_img}")
        
        context_tablet.close()
        
        # 3. Mobile Test (390x844)
        print("\n--- 3. Testing Mobile Viewport (390x844) ---")
        context_mobile = browser.new_context(viewport={"width": 390, "height": 844})
        page_mobile = context_mobile.new_page()
        page_mobile.goto(PAGE_URL, wait_until="networkidle")
        time.sleep(1)
        
        m_btn = page_mobile.locator("#ngisMobileMenuBtn")
        m_visible = m_btn.is_visible()
        print(f"Mobile menu button visible: {m_visible}")
        if not m_visible:
            errors.append("Mobile: #ngisMobileMenuBtn should be visible")
            
        context_mobile.close()
        browser.close()
        
    print("\n--- Summary ---")
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for err in errors:
            print(f"  - {err}")
        return False
    else:
        print("ALL VERIFICATIONS PASSED! No hamburger button on desktop, properly enabled on tablet & mobile.")
        return True

if __name__ == "__main__":
    success = test_navbar_hamburger_visibility()
    sys.exit(0 if success else 1)
