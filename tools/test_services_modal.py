from playwright.sync_api import sync_playwright

errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    page.wait_for_timeout(1000)
    
    # 1. Open modal
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(400)
    
    modal = page.query_selector('#mobileNewRequestModal')
    print('1. Modal open:', modal.is_visible())
    
    # Check backdrop styles
    backdrop_info = page.evaluate('''() => {
        const m = document.getElementById('mobileNewRequestModal');
        const cs = window.getComputedStyle(m);
        return {
            bg: cs.backgroundColor,
            blur: cs.backdropFilter || cs.webkitBackdropFilter,
            zIndex: cs.zIndex
        };
    }''')
    print('1. Backdrop info:', backdrop_info)
    
    # 2. Click X button with no changes
    x_btn = modal.query_selector("button[aria-label='Close']")
    x_btn.click()
    page.wait_for_timeout(400)
    print('2. Modal visible after X click (clean):', modal.is_visible())
    
    # 3. Open modal again
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(400)
    print('3. Modal re-opened:', modal.is_visible())
    
    # 4. Click Cancel button with no changes
    cancel_btn = modal.query_selector('#srvCancelBtn')
    cancel_btn.click()
    page.wait_for_timeout(400)
    print('4. Modal visible after Cancel click (clean):', modal.is_visible())
    
    # 5. Open modal, make dirty changes, test Cancel -> Keep Editing
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(400)
    
    # Select another service to make dirty
    page.click("button[data-key='transcript']")
    page.wait_for_timeout(200)
    
    cancel_btn.click()
    page.wait_for_timeout(400)
    
    confirm_dialog = page.query_selector(".ngis-dialog-backdrop.is-visible, [data-ngis-confirm-dialog='true']")
    print('5. Confirm dialog visible on dirty Cancel:', confirm_dialog is not None and confirm_dialog.is_visible())
    
    # Click Keep Editing
    keep_btn = page.query_selector(".ngis-dialog-cancel-btn")
    if keep_btn:
        keep_btn.click()
        page.wait_for_timeout(400)
        print('6. Modal still open after Keep Editing:', modal.is_visible())
        print('6. Confirm dialog closed:', confirm_dialog is None or not confirm_dialog.is_visible())
        
    # Now click Cancel again, and click Discard Request
    cancel_btn.click()
    page.wait_for_timeout(400)
    discard_btn = page.query_selector(".ngis-dialog-confirm-btn")
    if discard_btn:
        discard_btn.click()
        page.wait_for_timeout(400)
        print('7. Modal visible after Discard Request:', modal.is_visible())
        
    print('Console errors:', errors)
    browser.close()
print('Test completed!')
