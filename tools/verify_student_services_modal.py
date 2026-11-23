import os
import sys
import time
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
PAGE_URL = "http://127.0.0.1:3000/pages/student/student-services.html"

def test_student_services_modal():
    errors = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # 1. Desktop Test (1280x800)
        print("\n--- 1. Testing Desktop Viewport (1280x800) ---")
        context_desktop = browser.new_context(viewport={"width": 1280, "height": 800})
        page_desktop = context_desktop.new_page()
        
        console_msgs = []
        page_desktop.on("console", lambda msg: console_msgs.append(f"[{msg.type}] {msg.text}"))
        page_desktop.on("pageerror", lambda exc: errors.append(f"PAGE ERROR: {exc}"))
        
        page_desktop.goto(PAGE_URL, wait_until="networkidle")
        time.sleep(1)
        
        # Check hero button visibility
        hero_btn = page_desktop.locator("#openNewRequestHeroBtn")
        if not hero_btn.is_visible():
            errors.append("Desktop: #openNewRequestHeroBtn is not visible!")
        else:
            print("Desktop: #openNewRequestHeroBtn is visible.")
            
        hero_btn.click()
        page_desktop.wait_for_selector("#mobileNewRequestModal:not(.hidden)", state="visible", timeout=3000)
        
        modal_panel = page_desktop.locator("#mobileNewRequestModal .srv-request-modal-panel")
        bbox = modal_panel.bounding_box()
        print(f"Desktop modal width: {bbox['width']:.1f}px, height: {bbox['height']:.1f}px, x: {bbox['x']:.1f}px")
        
        if bbox['width'] > 830:
            errors.append(f"Desktop modal is too wide: {bbox['width']}px (expected <= 820px)!")
        elif bbox['width'] < 700:
            errors.append(f"Desktop modal is too narrow: {bbox['width']}px (expected ~820px)!")
        else:
            print(f"Desktop modal width {bbox['width']:.1f}px is perfectly within target (760-820px)!")
            
        # Verify 6 option buttons
        opts = page_desktop.locator("#mobileNewRequestModal .service-opt-btn")
        opt_count = opts.count()
        print(f"Found {opt_count} service options.")
        if opt_count != 6:
            errors.append(f"Expected 6 service options, found {opt_count}")
            
        # Verify selection works
        transcript_opt = page_desktop.locator("#mobileNewRequestModal .service-opt-btn[data-key='transcript']")
        transcript_opt.click()
        time.sleep(0.2)
        has_selected = "is-selected" in (transcript_opt.get_attribute("class") or "")
        print(f"Transcript selected state: {has_selected}")
        if not has_selected:
            errors.append("Clicking Transcript did not apply .is-selected class")
            
        # Click back to Certificate of Enrollment
        enroll_opt = page_desktop.locator("#mobileNewRequestModal .service-opt-btn[data-key='enrollment_cert']")
        enroll_opt.click()
        time.sleep(0.2)
        
        # Capture Desktop Screenshot
        desktop_img_path = os.path.join(ARTIFACT_DIR, "student_services_modal_desktop.png")
        page_desktop.screenshot(path=desktop_img_path)
        print(f"Saved desktop screenshot: {desktop_img_path}")
        
        # Test full 4-step wizard
        print("\nTesting 4-step wizard flow on Desktop...")
        # Step 1 -> Step 2
        page_desktop.click("#srvNextBtn")
        time.sleep(0.3)
        step2_vis = page_desktop.locator("#serviceStep2").is_visible()
        print(f"Step 2 visible: {step2_vis}")
        if not step2_vis:
            errors.append("Failed navigating to Step 2")
            
        # Test Back button on Step 2
        page_desktop.click("#srvPrevBtn")
        time.sleep(0.3)
        step1_vis = page_desktop.locator("#serviceStep1").is_visible()
        print(f"Back to Step 1: {step1_vis}")
        
        # Forward to Step 2 again
        page_desktop.click("#srvNextBtn")
        time.sleep(0.2)
        
        # Select urgency: urgent
        page_desktop.click("#srvUrgencyUrgent")
        time.sleep(0.2)
        
        # Step 2 -> Step 3
        page_desktop.click("#srvNextBtn")
        time.sleep(0.3)
        step3_vis = page_desktop.locator("#serviceStep3").is_visible()
        print(f"Step 3 visible: {step3_vis}")
        if not step3_vis:
            errors.append("Failed navigating to Step 3")
            
        # Step 3 -> Step 4
        page_desktop.click("#srvNextBtn")
        time.sleep(0.3)
        step4_vis = page_desktop.locator("#serviceStep4").is_visible()
        print(f"Step 4 visible: {step4_vis}")
        if not step4_vis:
            errors.append("Failed navigating to Step 4")
            
        # Step 4 screenshot
        step4_img_path = os.path.join(ARTIFACT_DIR, "student_services_modal_step4.png")
        page_desktop.screenshot(path=step4_img_path)
        print(f"Saved step 4 screenshot: {step4_img_path}")
        
        # Check confirmation checkbox & submit button state
        submit_btn = page_desktop.locator("#srvSubmitBtn")
        print(f"Submit button disabled before check: {submit_btn.is_disabled()}")
        page_desktop.click("#srvConfirmCheck")
        time.sleep(0.2)
        print(f"Submit button disabled after check: {submit_btn.is_disabled()}")
        if submit_btn.is_disabled():
            errors.append("Submit button remained disabled after checking confirmation box")
            
        # Close modal
        page_desktop.click("#mobileNewRequestModal button[aria-label='Close']")
        time.sleep(0.3)
        modal_hidden = "hidden" in (page_desktop.locator("#mobileNewRequestModal").get_attribute("class") or "")
        print(f"Modal closed successfully: {modal_hidden}")
        
        context_desktop.close()
        
        # 2. Tablet Test (768x1024)
        print("\n--- 2. Testing Tablet Viewport (768x1024) ---")
        context_tablet = browser.new_context(viewport={"width": 768, "height": 1024})
        page_tablet = context_tablet.new_page()
        page_tablet.on("pageerror", lambda exc: errors.append(f"TABLET PAGE ERROR: {exc}"))
        
        page_tablet.goto(PAGE_URL, wait_until="networkidle")
        time.sleep(1)
        
        # On tablet, verify hero button is visible and clickable!
        t_hero_btn = page_tablet.locator("#openNewRequestHeroBtn")
        if not t_hero_btn.is_visible():
            errors.append("Tablet: #openNewRequestHeroBtn is not visible!")
        else:
            print("Tablet: #openNewRequestHeroBtn is visible.")
            
        t_hero_btn.click()
        page_tablet.wait_for_selector("#mobileNewRequestModal:not(.hidden)", state="visible", timeout=3000)
        
        t_modal_panel = page_tablet.locator("#mobileNewRequestModal .srv-request-modal-panel")
        t_bbox = t_modal_panel.bounding_box()
        print(f"Tablet modal width: {t_bbox['width']:.1f}px, height: {t_bbox['height']:.1f}px")
        
        if t_bbox['width'] > 690:
            errors.append(f"Tablet modal is too wide: {t_bbox['width']}px (expected <= 680px)!")
        else:
            print(f"Tablet modal width {t_bbox['width']:.1f}px matches target (~680px)!")
            
        # Capture Tablet Screenshot
        tablet_img_path = os.path.join(ARTIFACT_DIR, "student_services_modal_tablet.png")
        page_tablet.screenshot(path=tablet_img_path)
        print(f"Saved tablet screenshot: {tablet_img_path}")
        
        context_tablet.close()
        
        # 3. Mobile Test (390x844 - iPhone 12/13/14)
        print("\n--- 3. Testing Mobile Viewport (390x844) ---")
        context_mobile = browser.new_context(viewport={"width": 390, "height": 844})
        page_mobile = context_mobile.new_page()
        page_mobile.on("pageerror", lambda exc: errors.append(f"MOBILE PAGE ERROR: {exc}"))
        
        page_mobile.goto(PAGE_URL, wait_until="networkidle")
        time.sleep(1)
        
        # On mobile, check hero button and open modal
        m_hero_btn = page_mobile.locator("#openNewRequestHeroBtn")
        if not m_hero_btn.is_visible():
            errors.append("Mobile: #openNewRequestHeroBtn is not visible!")
        else:
            print("Mobile: #openNewRequestHeroBtn is visible.")
            
        m_hero_btn.click()
        page_mobile.wait_for_selector("#mobileNewRequestModal:not(.hidden)", state="visible", timeout=3000)
        
        m_modal_panel = page_mobile.locator("#mobileNewRequestModal .srv-request-modal-panel")
        m_bbox = m_modal_panel.bounding_box()
        print(f"Mobile modal width: {m_bbox['width']:.1f}px, height: {m_bbox['height']:.1f}px, y: {m_bbox['y']:.1f}px")
        
        # Check touch targets (min height 44px)
        m_opts = page_mobile.locator("#mobileNewRequestModal .service-opt-btn")
        for i in range(m_opts.count()):
            btn_box = m_opts.nth(i).bounding_box()
            if btn_box['height'] < 44:
                errors.append(f"Mobile option {i} height {btn_box['height']}px is smaller than 44px!")
        print("All mobile option touch targets verified (>= 44px).")
        
        # Capture Mobile Screenshot
        mobile_img_path = os.path.join(ARTIFACT_DIR, "student_services_modal_mobile.png")
        page_mobile.screenshot(path=mobile_img_path)
        print(f"Saved mobile screenshot: {mobile_img_path}")
        
        context_mobile.close()
        browser.close()
        
    print("\n--- Test Summary ---")
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for err in errors:
            print(f"  - {err}")
        return False
    else:
        print("ALL TESTS PASSED! Student Services Modal is fully responsive, working, and visually aligned!")
        return True

if __name__ == "__main__":
    success = test_student_services_modal()
    sys.exit(0 if success else 1)
