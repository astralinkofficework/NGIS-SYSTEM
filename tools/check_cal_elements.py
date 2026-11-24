from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-calendar.html', wait_until='networkidle')
    
    res = page.evaluate("""() => {
        return {
            heroBody: !!document.querySelector('.hero-body'),
            kpiGrid: !!document.querySelector('.cal-kpi-grid'),
            filterChips: !!document.querySelector('.cal-filter-chips'),
            exportBtn: !!document.querySelector('.cal-btn-action[data-action="export"]')
        };
    }""")
    print('Current elements on student-calendar.html:', res)
    browser.close()
