from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-lost-found.html', wait_until='networkidle')
    page.evaluate("openReportModal('lost')")
    page.wait_for_timeout(300)
    
    info = page.evaluate("""() => {
        const el = document.getElementById('reportModal');
        return {
            classes: el.className,
            bodyClasses: document.body.className,
            matches1: el.matches('body.student-dashboard .lf-modal-overlay'),
            matches2: el.matches('.student-dashboard .lf-modal-overlay')
        };
    }""")
    print('Matches:', info)
    browser.close()
