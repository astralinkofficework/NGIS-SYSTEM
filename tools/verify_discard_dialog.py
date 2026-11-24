import sys
from playwright.sync_api import sync_playwright

viewports = [
    ('mobile_320', 320, 568),
    ('mobile_375', 375, 667),
    ('mobile_390', 390, 844),
    ('mobile_430', 430, 932),
    ('tablet_768', 768, 1024),
    ('desktop_1440', 1440, 900)
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    for name, w, h in viewports:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
        
        # Open new request wizard
        page.evaluate("() => { if (typeof openNewRequestModal === 'function') openNewRequestModal(); }")
        page.wait_for_timeout(400)
        
        # Set dirty state and trigger close
        page.evaluate("() => { srvIsDirty = true; closeNewRequestModal(false); }")
        page.wait_for_timeout(500)
        
        # Inspect dialog
        info = page.evaluate("""() => {
            const d = document.getElementById('ngisUniversalDialogBackdrop');
            if (!d) return { error: 'No dialog found' };
            const card = d.querySelector('.ngis-dialog-card');
            const cancelBtn = d.querySelector('.ngis-dialog-cancel-btn');
            const confirmBtn = d.querySelector('.ngis-dialog-confirm-btn');
            
            const cardRect = card ? card.getBoundingClientRect() : null;
            const docWidth = document.documentElement.clientWidth;
            const docScrollWidth = document.documentElement.scrollWidth;
            
            return {
                title: d.querySelector('.ngis-dialog-title') ? d.querySelector('.ngis-dialog-title').innerText.trim() : null,
                desc: d.querySelector('.ngis-dialog-desc') ? d.querySelector('.ngis-dialog-desc').innerText.trim() : null,
                hasBadge: !!d.querySelector('.ngis-dialog-badge'),
                hasIconBadge: !!d.querySelector('.ngis-dialog-icon-badge'),
                hasConsequence: !!d.querySelector('.ngis-dialog-consequence'),
                cancelText: cancelBtn ? cancelBtn.innerText.trim() : null,
                confirmText: confirmBtn ? confirmBtn.innerText.trim() : null,
                cardWidth: card ? Math.round(cardRect.width) : null,
                cardHeight: card ? Math.round(cardRect.height) : null,
                cardLeft: card ? Math.round(cardRect.left) : null,
                docWidth: docWidth,
                docScrollWidth: docScrollWidth,
                hasOverflow: docScrollWidth > docWidth,
                cancelBtnWidth: cancelBtn ? Math.round(cancelBtn.getBoundingClientRect().width) : null,
                confirmBtnWidth: confirmBtn ? Math.round(confirmBtn.getBoundingClientRect().width) : null,
                isStacked: cancelBtn && confirmBtn ? Math.abs(cancelBtn.getBoundingClientRect().top - confirmBtn.getBoundingClientRect().top) > 20 : false
            };
        }""")
        
        print(f"[{name} - {w}x{h}] info: {info}")
        screenshot_path = f"tools/discard_dialog_{name}.png"
        page.screenshot(path=screenshot_path)
        page.close()

    # Functional behavioral tests on desktop and mobile
    # Test 1: Escape key cancels without discarding (dialog closes, request modal stays open)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate("() => { openNewRequestModal(); srvIsDirty = true; closeNewRequestModal(false); }")
    page.wait_for_timeout(400)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    res_escape = page.evaluate("""() => {
        const dialogOpen = !!document.getElementById('ngisUniversalDialogBackdrop');
        const modal = document.getElementById('mobileNewRequestModal');
        const modalOpen = modal && !modal.classList.contains('hidden');
        return { dialogOpen, modalOpen };
    }""")
    print("Test 1 (Escape key):", res_escape, "-> PASSED" if (not res_escape['dialogOpen'] and res_escape['modalOpen']) else "-> FAILED")
    page.close()

    # Test 2: Close 'X' button cancels without discarding
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate("() => { openNewRequestModal(); srvIsDirty = true; closeNewRequestModal(false); }")
    page.wait_for_timeout(400)
    page.click(".ngis-dialog-close-btn")
    page.wait_for_timeout(400)
    res_close = page.evaluate("""() => {
        const dialogOpen = !!document.getElementById('ngisUniversalDialogBackdrop');
        const modal = document.getElementById('mobileNewRequestModal');
        const modalOpen = modal && !modal.classList.contains('hidden');
        return { dialogOpen, modalOpen };
    }""")
    print("Test 2 (Close 'X' btn):", res_close, "-> PASSED" if (not res_close['dialogOpen'] and res_close['modalOpen']) else "-> FAILED")
    page.close()

    # Test 3: 'Keep Editing' cancels without discarding
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate("() => { openNewRequestModal(); srvIsDirty = true; closeNewRequestModal(false); }")
    page.wait_for_timeout(400)
    page.click(".ngis-dialog-cancel-btn")
    page.wait_for_timeout(400)
    res_keep = page.evaluate("""() => {
        const dialogOpen = !!document.getElementById('ngisUniversalDialogBackdrop');
        const modal = document.getElementById('mobileNewRequestModal');
        const modalOpen = modal && !modal.classList.contains('hidden');
        return { dialogOpen, modalOpen };
    }""")
    print("Test 3 (Keep Editing btn):", res_keep, "-> PASSED" if (not res_keep['dialogOpen'] and res_keep['modalOpen']) else "-> FAILED")
    page.close()

    # Test 4: 'Discard Request' discards and closes modal
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate("() => { openNewRequestModal(); srvIsDirty = true; closeNewRequestModal(false); }")
    page.wait_for_timeout(400)
    page.click(".ngis-dialog-confirm-btn")
    page.wait_for_timeout(400)
    res_discard = page.evaluate("""() => {
        const dialogOpen = !!document.getElementById('ngisUniversalDialogBackdrop');
        const modal = document.getElementById('mobileNewRequestModal');
        const modalClosed = !modal || modal.classList.contains('hidden');
        return { dialogOpen, modalClosed };
    }""")
    print("Test 4 (Discard Request btn):", res_discard, "-> PASSED" if (not res_discard['dialogOpen'] and res_discard['modalClosed']) else "-> FAILED")
    page.close()

    # Test 5: Non-student portal (e.g. admin) still receives standard dialog with consequence/badge
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/admin/admin-classes.html', wait_until='networkidle')
    page.evaluate("""() => {
        window.NGIS_UX.confirm({
            title: "Delete Class Section?",
            description: "Are you sure you want to delete this section?",
            consequence: "All assigned students will be unlinked.",
            isDestructive: true
        });
    }""")
    page.wait_for_timeout(400)
    admin_info = page.evaluate("""() => {
        const d = document.getElementById('ngisUniversalDialogBackdrop');
        return {
            hasBadge: !!d.querySelector('.ngis-dialog-badge'),
            hasIconBadge: !!d.querySelector('.ngis-dialog-icon-badge'),
            hasConsequence: !!d.querySelector('.ngis-dialog-consequence')
        };
    }""")
    print("Test 5 (Admin Portal preservation):", admin_info, "-> PASSED" if (admin_info['hasBadge'] and admin_info['hasIconBadge'] and admin_info['hasConsequence']) else "-> FAILED")
    page.close()

    browser.close()
    print("ALL TESTS COMPLETED!")
