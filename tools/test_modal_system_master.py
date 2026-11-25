import os
import time
from playwright.sync_api import sync_playwright

output_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
os.makedirs(output_dir, exist_ok=True)

errors = []
results = {}

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # =========================================================================
    # Test 1: student-services.html (Desktop 1280x900)
    # =========================================================================
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.on('console', lambda msg: errors.append(f"[console.{msg.type}] {msg.text}") if msg.type == 'error' else None)
    page.on('pageerror', lambda exc: errors.append(f"[pageerror] {str(exc)}"))
    
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    page.wait_for_timeout(1000)
    
    # 1.1 Open modal
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(300)
    
    modal = page.query_selector('#mobileNewRequestModal')
    results['services_open'] = modal.is_visible()
    
    # Check styles
    srv_styles = page.evaluate('''() => {
        const m = document.getElementById('mobileNewRequestModal');
        const cs = window.getComputedStyle(m);
        return {
            bg: cs.backgroundColor,
            blur: cs.backdropFilter || cs.webkitBackdropFilter,
            zIndex: cs.zIndex
        };
    }''')
    results['services_backdrop'] = srv_styles
    
    page.screenshot(path=os.path.join(output_dir, "master_services_modal_desktop.png"))
    
    # 1.2 Test Clean X Close
    x_btn = modal.query_selector("button[aria-label='Close']")
    x_btn.click()
    page.wait_for_timeout(300)
    results['services_clean_x_closed'] = not modal.is_visible()
    
    # 1.3 Test Clean Cancel Close
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(300)
    cancel_btn = modal.query_selector('#srvCancelBtn')
    cancel_btn.click()
    page.wait_for_timeout(300)
    results['services_clean_cancel_closed'] = not modal.is_visible()
    
    # 1.4 Test Dirty Cancel -> Keep Editing -> Discard Request
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(300)
    
    # Select another option to make form dirty
    page.click("button[data-key='transcript']")
    page.wait_for_timeout(200)
    
    cancel_btn.click()
    page.wait_for_timeout(350)
    
    confirm_backdrop = page.query_selector('.ngis-dialog-backdrop.is-visible, .ngis-dialog-backdrop.is-open')
    results['services_confirm_dialog_visible'] = (confirm_backdrop is not None and confirm_backdrop.is_visible())
    
    page.screenshot(path=os.path.join(output_dir, "master_services_confirm_dialog.png"))
    
    # Click Keep Editing
    keep_btn = page.query_selector('.ngis-dialog-cancel-btn')
    if keep_btn:
        keep_btn.click()
        page.wait_for_timeout(300)
        results['services_keep_editing_modal_open'] = modal.is_visible()
        dialog_after_keep = page.query_selector('.ngis-dialog-backdrop.is-visible')
        results['services_keep_editing_dialog_closed'] = (dialog_after_keep is None or not dialog_after_keep.is_visible())
    
    # Click Cancel again and Discard Request
    cancel_btn.click()
    page.wait_for_timeout(350)
    discard_btn = page.query_selector('.ngis-dialog-confirm-btn')
    if discard_btn:
        discard_btn.click()
        page.wait_for_timeout(500)
        results['services_discard_modal_closed'] = not modal.is_visible()
        
    # 1.5 Test 4-Step Wizard Navigation
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(300)
    
    # Step 1: select enrollment cert and continue
    page.click("button[data-key='enrollment_cert']")
    page.wait_for_timeout(150)
    next_btn = modal.query_selector('#srvNextBtn')
    next_btn.click()
    page.wait_for_timeout(300)
    
    step2_active = page.evaluate("() => document.getElementById('serviceStep2') && !document.getElementById('serviceStep2').classList.contains('hidden')")
    results['services_step2_reached'] = step2_active
    
    # Step 2: fill purpose and continue to Step 3
    page.select_option('#srvPurpose', 'Visa & Embassy Application')
    page.wait_for_timeout(150)
    next_btn.click()
    page.wait_for_timeout(300)
    step3_active = page.evaluate("() => document.getElementById('serviceStep3') && !document.getElementById('serviceStep3').classList.contains('hidden')")
    results['services_step3_reached'] = step3_active
    
    # Step 3: continue to Step 4
    next_btn.click()
    page.wait_for_timeout(300)
    step4_active = page.evaluate("() => document.getElementById('serviceStep4') && !document.getElementById('serviceStep4').classList.contains('hidden')")
    results['services_step4_reached'] = step4_active
    
    # Step 4: verify submit button disabled until checkbox checked
    submit_btn = modal.query_selector('#srvSubmitBtn')
    results['services_submit_initially_disabled'] = submit_btn.is_disabled()
    
    page.click('#srvConfirmCheck')
    page.wait_for_timeout(150)
    results['services_submit_enabled_after_check'] = not submit_btn.is_disabled()
    
    # Close wizard cleanly with force
    page.evaluate("() => closeNewRequestModal(true)")
    page.wait_for_timeout(300)
    
    # =========================================================================
    # Test 2: student-services.html Mobile (375x812)
    # =========================================================================
    mobile_page = browser.new_page(viewport={'width': 375, 'height': 812})
    mobile_page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    mobile_page.wait_for_timeout(1000)
    
    mobile_page.click('#openNewRequestHeroBtn')
    mobile_page.wait_for_timeout(350)
    mobile_modal = mobile_page.query_selector('#mobileNewRequestModal')
    results['services_mobile_open'] = mobile_modal.is_visible()
    
    mobile_page.screenshot(path=os.path.join(output_dir, "master_services_modal_mobile.png"))
    
    # Close mobile modal
    mobile_modal.query_selector("button[aria-label='Close']").click()
    mobile_page.wait_for_timeout(300)
    results['services_mobile_closed'] = not mobile_modal.is_visible()
    
    mobile_page.close()
    page.close()
    
    # =========================================================================
    # Test 3: student-lost-found.html (Desktop 1280x900)
    # =========================================================================
    lf_page = browser.new_page(viewport={'width': 1280, 'height': 900})
    lf_page.goto('http://127.0.0.1:3000/pages/student/student-lost-found.html')
    lf_page.wait_for_timeout(1000)
    
    # 3.1 Open Report Modal
    lf_page.click('#openReportHeroBtn')
    lf_page.wait_for_timeout(300)
    
    report_modal = lf_page.query_selector('#reportModal')
    results['lf_report_modal_open'] = report_modal.is_visible()
    
    lf_styles = lf_page.evaluate('''() => {
        const m = document.getElementById('reportModal');
        const cs = window.getComputedStyle(m);
        return {
            bg: cs.backgroundColor,
            blur: cs.backdropFilter || cs.webkitBackdropFilter,
            zIndex: cs.zIndex
        };
    }''')
    results['lf_backdrop'] = lf_styles
    
    lf_page.screenshot(path=os.path.join(output_dir, "master_lost_found_modal_desktop.png"))
    
    # 3.2 Clean X Close
    lf_page.click("#reportModal button[aria-label='Close']")
    lf_page.wait_for_timeout(300)
    results['lf_clean_x_closed'] = not report_modal.is_visible()
    
    # 3.3 Dirty X Close -> Keep Editing -> Discard Draft
    lf_page.click('#openReportHeroBtn')
    lf_page.wait_for_timeout(300)
    
    lf_page.fill('#formTitle', 'Blue Casio FX-991EX Calculator')
    lf_page.fill('#formDescription', 'Left in physics lab room 302 on table 4')
    
    lf_page.click("#reportModal button[aria-label='Close']")
    lf_page.wait_for_timeout(350)
    
    lf_confirm = lf_page.query_selector('.ngis-dialog-backdrop.is-visible, .ngis-dialog-backdrop.is-open')
    results['lf_confirm_dialog_visible'] = (lf_confirm is not None and lf_confirm.is_visible())
    
    lf_page.screenshot(path=os.path.join(output_dir, "master_lost_found_confirm_dialog.png"))
    
    # Keep editing
    lf_keep = lf_page.query_selector('.ngis-dialog-cancel-btn')
    if lf_keep:
        lf_keep.click()
        lf_page.wait_for_timeout(300)
        results['lf_keep_editing_modal_open'] = report_modal.is_visible()
        results['lf_title_preserved'] = (lf_page.input_value('#formTitle') == 'Blue Casio FX-991EX Calculator')
        
    # Discard Draft
    lf_page.click("#reportModal button[aria-label='Close']")
    lf_page.wait_for_timeout(350)
    lf_discard = lf_page.query_selector('.ngis-dialog-confirm-btn')
    if lf_discard:
        lf_discard.click()
        lf_page.wait_for_timeout(500)
        results['lf_discard_modal_closed'] = not report_modal.is_visible()
        
    # =========================================================================
    # Test 4: student-lost-found.html Mobile (375x812)
    # =========================================================================
    lf_mobile_page = browser.new_page(viewport={'width': 375, 'height': 812})
    lf_mobile_page.goto('http://127.0.0.1:3000/pages/student/student-lost-found.html')
    lf_mobile_page.wait_for_timeout(1000)
    
    lf_mobile_page.click('#fabReportBtn')
    lf_mobile_page.wait_for_timeout(350)
    
    lf_mob_modal = lf_mobile_page.query_selector('#reportModal')
    results['lf_mobile_open'] = lf_mob_modal.is_visible()
    
    lf_mobile_page.screenshot(path=os.path.join(output_dir, "master_lost_found_modal_mobile.png"))
    
    lf_mobile_page.click("#reportModal button[aria-label='Close']")
    lf_mobile_page.wait_for_timeout(300)
    results['lf_mobile_closed'] = not lf_mob_modal.is_visible()
    
    lf_mobile_page.close()
    lf_page.close()
    browser.close()

print("="*60)
print("MASTER MODAL VERIFICATION RESULTS:")
for k, v in results.items():
    print(f"  {k}: {v}")
print(f"Console errors: {errors}")
print("="*60)
