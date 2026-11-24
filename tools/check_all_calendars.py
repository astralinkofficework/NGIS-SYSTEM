from playwright.sync_api import sync_playwright

pages = [
    'http://127.0.0.1:3000/pages/admin/admin-calendar.html',
    'http://127.0.0.1:3000/pages/principal/principal-calendar.html',
    'http://127.0.0.1:3000/pages/shared/calendar.html?portal=student'
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for url in pages:
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(url, wait_until='networkidle')
        res = page.evaluate("""() => {
            return {
                kpiGrid: !!document.querySelector('.cal-kpi-grid'),
                filterChips: !!document.querySelector('.cal-filter-chips'),
                exportBtn: !!document.querySelector('.cal-btn-action[data-action="export"]')
            };
        }""")
        print(url.split('/')[-1], res)
    browser.close()
