from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.on('console', lambda msg: print('CONSOLE:', msg.text))
    page.evaluate("""() => {
        openNewRequestModal();
        srvIsDirty = true;
        closeNewRequestModal(false);
        
        const m = document.getElementById('mobileNewRequestModal');
        const origAdd = m.classList.add.bind(m.classList);
        m.classList.add = function(...args) {
            if (args.includes('hidden')) {
                console.log('STACK_OF_HIDDEN: ' + (new Error().stack));
            }
            return origAdd(...args);
        };
    }""")
    page.wait_for_timeout(300)
    page.keyboard.press('Escape')
    page.wait_for_timeout(400)
    browser.close()
