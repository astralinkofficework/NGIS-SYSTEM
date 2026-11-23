from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    logs = []
    page.on('console', lambda msg: logs.append(msg.text))
    page.on('pageerror', lambda err: logs.append(str(err)))
    
    page.goto('http://127.0.0.1:3000/pages/student/student-timetable.html', wait_until='networkidle')
    page.wait_for_timeout(600)
    
    res0 = page.evaluate('''() => {
        const b = document.getElementById('wkttToggleBtn');
        return {
            exists: !!b,
            text: b ? b.innerText : null,
            expanded: window.state ? window.state.isExpanded : null
        };
    }''')
    print('Before click:', res0)
    
    page.click('#wkttToggleBtn')
    page.wait_for_timeout(500)
    
    res1 = page.evaluate('''() => {
        const b = document.getElementById('wkttToggleBtn');
        const rows = document.querySelectorAll('.wktt-row');
        return {
            exists: !!b,
            text: b ? b.innerText : null,
            rowCount: rows.length
        };
    }''')
    print('After bottom click:', res1)
    print('Console logs:', logs)
    browser.close()
