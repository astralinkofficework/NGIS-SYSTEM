from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-timetable.html', wait_until='networkidle')
    page.wait_for_timeout(1000)
    
    info = page.evaluate('''() => {
        const groups = document.querySelectorAll('.wktt-day-group');
        const rows = document.querySelectorAll('.wktt-row');
        const dayHeadings = Array.from(document.querySelectorAll('.wktt-day-head')).map(h => h.innerText.replace(/\\n/g, ' '));
        const subtitle = document.getElementById('wkttSubtitle') ? document.getElementById('wkttSubtitle').innerText : '';
        const meta = document.getElementById('wkttMetaStrip') ? document.getElementById('wkttMetaStrip').innerText : '';
        return {
            groupsCount: groups.length,
            rowsCount: rows.length,
            dayHeadings: dayHeadings,
            subtitle: subtitle,
            meta: meta
        };
    }''')
    print('Timetable page info:', info)
    page.screenshot(path='tools/student_timetable_current.png', full_page=True)
    browser.close()
