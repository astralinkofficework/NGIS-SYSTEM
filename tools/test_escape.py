from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate('''() => {
        openNewRequestModal();
        srvIsDirty = true;
        closeNewRequestModal(false);
    }''')
    page.wait_for_timeout(300)
    print('Before escape:')
    print(page.evaluate('''() => {
        const m = document.getElementById('mobileNewRequestModal');
        const d = document.getElementById('ngisUniversalDialogBackdrop');
        return {
            modalClasses: m ? m.className : null,
            modalHidden: m ? m.classList.contains('hidden') : null,
            dialogExists: !!d
        };
    }'''))
    
    page.keyboard.press('Escape')
    page.wait_for_timeout(400)
    print('After escape:')
    print(page.evaluate('''() => {
        const m = document.getElementById('mobileNewRequestModal');
        const d = document.getElementById('ngisUniversalDialogBackdrop');
        return {
            modalClasses: m ? m.className : null,
            modalHidden: m ? m.classList.contains('hidden') : null,
            dialogExists: !!d
        };
    }'''))
    browser.close()
