from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    
    # Open new request wizard
    page.evaluate("() => { if (typeof openNewRequestModal === 'function') openNewRequestModal(); }")
    page.wait_for_timeout(300)
    
    # Select a service to make it dirty
    page.evaluate("() => { srvIsDirty = true; closeNewRequestModal(false); }")
    page.wait_for_timeout(400)
    
    dialog_info = page.evaluate("""() => {
        const d = document.getElementById('ngisUniversalDialogBackdrop');
        if (!d) return 'No dialog found';
        const card = d.querySelector('.ngis-dialog-card');
        return {
            title: d.querySelector('.ngis-dialog-title') ? d.querySelector('.ngis-dialog-title').innerText : null,
            desc: d.querySelector('.ngis-dialog-desc') ? d.querySelector('.ngis-dialog-desc').innerText : null,
            badge: d.querySelector('.ngis-dialog-badge') ? d.querySelector('.ngis-dialog-badge').innerText : null,
            iconBadge: !!d.querySelector('.ngis-dialog-icon-badge'),
            consequence: !!d.querySelector('.ngis-dialog-consequence'),
            cancelBtn: d.querySelector('.ngis-dialog-cancel-btn') ? d.querySelector('.ngis-dialog-cancel-btn').innerText : null,
            confirmBtn: d.querySelector('.ngis-dialog-confirm-btn') ? d.querySelector('.ngis-dialog-confirm-btn').innerText : null,
            cardWidth: card ? card.offsetWidth : null,
            cardHeight: card ? card.offsetHeight : null
        };
    }""")
    print('Current dialog info:', dialog_info)
    page.screenshot(path='tools/dialog_before.png')
    browser.close()
