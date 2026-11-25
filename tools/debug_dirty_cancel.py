from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    page.wait_for_timeout(1000)
    
    # Open modal
    page.click('#openNewRequestHeroBtn')
    page.wait_for_timeout(400)
    
    # Click transcript
    page.click("button[data-key='transcript']")
    page.wait_for_timeout(200)
    
    dirty = page.evaluate('window.srvIsDirty')
    print('srvIsDirty after transcript click:', dirty)
    
    # Click Cancel
    page.click('#srvCancelBtn')
    page.wait_for_timeout(500)
    
    # Inspect all dialog elements
    dialog_info = page.evaluate('''() => {
        const bd = document.querySelector('.ngis-dialog-backdrop');
        if (!bd) return null;
        const cs = window.getComputedStyle(bd);
        return {
            classes: bd.className,
            display: cs.display,
            visibility: cs.visibility,
            opacity: cs.opacity,
            zIndex: cs.zIndex,
            html: bd.outerHTML.substring(0, 300)
        };
    }''')
    print('Dialog info:', dialog_info)
    
    browser.close()
