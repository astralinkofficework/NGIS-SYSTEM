import os
import sys
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
BASE_URL = "http://127.0.0.1:3000"

def run_tests():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # 1. Desktop Test - Student Portal
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        page.wait_for_selector("#ngisGlobalNavbar", timeout=5000)
        
        # Check computed styles of topbar
        bg_color = page.evaluate("() => window.getComputedStyle(document.getElementById('ngisGlobalNavbar')).backgroundColor")
        print(f"Desktop Topbar Background Color: {bg_color}")
        assert bg_color in ["rgba(0, 0, 0, 0)", "transparent"], f"Expected transparent bg, got {bg_color}"
        
        # Take screenshot of clean desktop topbar
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_desktop_student.png"))
        print("Captured master_topbar_desktop_student.png")
        
        # 2. Test Notifications Panel
        notif_btn = page.locator("#ngisDesktopNotifBtn")
        notif_btn.click()
        page.wait_for_selector("#ngisNavNotifPanel.is-open", timeout=3000)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_notif_panel.png"))
        print("Captured master_topbar_notif_panel.png")
        
        # Click Mark all as read
        mark_all = page.locator("#ngisNotifMarkAllBtn")
        mark_all.click()
        page.wait_for_timeout(300)
        badge_txt = page.locator("#ngisNotifBadge").text_content()
        print(f"Badge after mark all read: {badge_txt}")
        
        # 3. Test Quick Actions Panel
        quick_btn = page.locator("#ngisDesktopQuickBtn")
        quick_btn.click()
        page.wait_for_selector("#ngisNavQuickPanel.is-open", timeout=3000)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_quick_panel.png"))
        print("Captured master_topbar_quick_panel.png")
        
        # 4. Test User Profile Menu Panel
        profile_chip = page.locator("#ngisNavProfileChip")
        profile_chip.click()
        page.wait_for_selector("#ngisNavAccountPanel.is-open", timeout=3000)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_profile_panel.png"))
        print("Captured master_topbar_profile_panel.png")
        
        # Dismiss menu by clicking outside
        page.mouse.click(500, 300)
        page.wait_for_timeout(200)
        
        # 5. Test Teacher Portal
        page.goto(f"{BASE_URL}/pages/teacher/teacher.html", wait_until="networkidle")
        page.wait_for_selector("#ngisGlobalNavbar", timeout=5000)
        teacher_bg = page.evaluate("() => window.getComputedStyle(document.getElementById('ngisGlobalNavbar')).backgroundColor")
        assert teacher_bg in ["rgba(0, 0, 0, 0)", "transparent"], f"Teacher bg expected transparent, got {teacher_bg}"
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_desktop_teacher.png"))
        print("Captured master_topbar_desktop_teacher.png")
        
        # 6. Test Principal Portal
        page.goto(f"{BASE_URL}/pages/principal/principal.html", wait_until="networkidle")
        page.wait_for_selector("#ngisGlobalNavbar", timeout=5000)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_desktop_principal.png"))
        print("Captured master_topbar_desktop_principal.png")
        
        # 7. Test Admin Portal
        page.goto(f"{BASE_URL}/pages/admin/admin.html", wait_until="networkidle")
        page.wait_for_selector("#ngisGlobalNavbar", timeout=5000)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_desktop_admin.png"))
        print("Captured master_topbar_desktop_admin.png")
        
        # 8. Test Tablet Viewport (768px)
        page_tablet = browser.new_page(viewport={"width": 768, "height": 1024})
        page_tablet.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        page_tablet.wait_for_selector("#ngisGlobalNavbar", timeout=5000)
        page_tablet.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_tablet_768.png"))
        print("Captured master_topbar_tablet_768.png")
        
        # 9. Test Mobile Viewport (390px)
        page_mobile = browser.new_page(viewport={"width": 390, "height": 844})
        page_mobile.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        page_mobile.wait_for_selector("#ngisGlobalNavbar", timeout=5000)
        page_mobile.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_mobile_390.png"))
        print("Captured master_topbar_mobile_390.png")
        
        # Test mobile notification panel
        m_notif = page_mobile.locator("#ngisMobileNotifBtn")
        m_notif.click()
        page_mobile.wait_for_selector("#ngisNavNotifPanel.is-open", timeout=3000)
        page_mobile.wait_for_timeout(300)
        page_mobile.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_mobile_notif.png"))
        print("Captured master_topbar_mobile_notif.png")
        
        # Test mobile profile menu
        m_prof = page_mobile.locator("#ngisMobileProfileBtn")
        m_prof.click()
        page_mobile.wait_for_selector("#ngisNavAccountPanel.is-open", timeout=3000)
        page_mobile.wait_for_timeout(300)
        page_mobile.screenshot(path=os.path.join(ARTIFACT_DIR, "master_topbar_mobile_profile.png"))
        print("Captured master_topbar_mobile_profile.png")
        
        browser.close()
        print("ALL MASTER TOPBAR TESTS PASSED!")

if __name__ == "__main__":
    run_tests()
